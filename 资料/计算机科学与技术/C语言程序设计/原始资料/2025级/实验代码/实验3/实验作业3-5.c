#include <stdio.h>

int main()
{
	int n;
	int i=1;
	double sum=0,t=1;
	printf("请输入一个正整数：\n");
	scanf("%d",&n);
	for(i=1;i<=n;i++){
		t=t*i;
		sum=sum+t;
	}
	printf("sum is %f",sum);
	return 0; 
}
