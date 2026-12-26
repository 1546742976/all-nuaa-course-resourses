#include <stdio.h>
int main()
{
	int i=1000,count=0;
	int a,b,c,d,x;
	for(i=1000;i<=9999;i++){
		x=i;
		a=x%10;
		x=x/10;
		b=x%10;
		x=x/10;
		c=x%10;
		d=x/10;
		if(a==d && b==c){
			printf("%d  ",i);
			count++;
			if(count%6==0){
				printf("\n");
			}
		}
	}
	printf("\n共有%d个逆序数",count);
	return 0;
}
