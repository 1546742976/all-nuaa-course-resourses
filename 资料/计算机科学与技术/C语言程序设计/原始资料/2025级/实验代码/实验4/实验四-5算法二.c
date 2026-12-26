#include <stdio.h>
int main()
{
	int m,n,i=1,x=1;
	printf("请输入两个大于2的正整数m,n\n");
	scanf("%d%d",&m,&n);
	for(i=1;i<=m;i++){
		for(x=1;x<=n;x++){
			if(i==1 || i==m || x==1 || x==n){
				printf("*");
			}else{
				printf(" ");
			}
		}
		printf("\n");
	}
	return 0;
}
