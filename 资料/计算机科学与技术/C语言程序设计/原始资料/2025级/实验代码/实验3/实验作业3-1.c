#include <stdio.h>

int main()
{
	int x,y,z;
	printf("请依次输入三个整数：xyz\n");
	scanf("%d%d%d",&x,&y,&z);
	if(x<y){
		if(y<z){
			printf("%d,%d,%d",x,y,z);
		}else{
			if(x<z){
				printf("%d,%d,%d",x,z,y);
			}else{
				printf("%d,%d,%d",z,x,y);
			}
		}
	}else{
		if(x<z){
			printf("%d,%d.%d",y,x,z);
		}else{
			if(y<z){
				printf("%d,%d,%d",y,z,x);
			}else{
				printf("%d,%d,%d",z,y,x);
			}
		}
	}
    return 0;
}
